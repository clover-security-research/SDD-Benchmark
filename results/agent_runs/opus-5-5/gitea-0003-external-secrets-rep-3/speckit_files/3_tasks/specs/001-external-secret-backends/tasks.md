---

description: "Task list for External Secret Backends for Actions"
---

# Tasks: External Secret Backends for Actions

**Input**: Design documents from `specs/001-external-secret-backends/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The spec does not ask for TDD, but plan.md (Testing) and research.md R14 define the test set, and `AGENTS.md` requires tests for new behavior. Decision taken without a human: write the tests in each story phase next to the implementation, not strictly test-first, and keep to the fewest, fastest tests (unit first, integration < 2s, e2e < 4s).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US6)
- Paths are relative to the repository root (Gitea monolith: `modules/`, `models/`, `services/`, `routers/`, `templates/`, `web_src/`, `tests/`)

## Rules that apply to every task

- Read the `docs/` guides first: `guidelines-backend.md` (Go), `guidelines-frontend.md` (TS, CSS, Vue, templates), `testing.md` (tests), `development.md` (config, migrations).
- New `.go` files get a 2026 copyright header. Error prefixes name their own function. Sizes are written as multiplications.
- Run `make fmt` after `.go` edits, `make tidy` after `go.mod` edits, `make generate-swagger` after API changes, and the matching `make lint-*` target.
- Locale strings go only in `options/locale/locale_en-US.json`.
- No resolved value or backend token may be written to the DB (except `ActionSecretBackendLease.EncryptedToken`), logs, audit, API or summaries (FR-018). Backend response bodies are never logged or stored.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Instance setting, egress policy and the backend client skeleton that every story uses.

- [ ] T001 Add `Actions.ExternalSecrets` (`Enabled`, `AllowedHostList`, `RequestTimeout`, `ResolveTimeout`, `MaxConcurrentRequestsPerConnection`) and load/validate `[actions.external_secrets]` per [contracts/config.md](contracts/config.md) (defaults, fatal errors for timeouts ≤ 0 and concurrency < 1) in `modules/setting/actions.go`, with a load test in `modules/setting/actions_test.go`
- [ ] T002 [P] Document `[actions.external_secrets]`, `[cron.actions_secret_backend_leases]` and `[cron.actions_secret_backend_health]` exactly as in [contracts/config.md](contracts/config.md) in `custom/conf/app.example.ini`
- [ ] T003 Add `NewExternalSecretsPolicy()` (always Strict, `WithAllow(setting.Actions.ExternalSecrets.AllowedHostList, "actions.external_secrets.ALLOWED_HOST_LIST")`, `WithLocalNeedsIPAllow()`, `WithProxy`) per research.md R9 in `modules/egress/policies.go`, with tests for "empty list allows nothing" and "private IP needs CIDR entry" in `modules/egress/policies_test.go` (depends on T001)
- [ ] T004 Create `modules/secretbackend/backend.go`: the `Backend` interface (Login, Read, Renew, Revoke, Health), the `Outcome` type with every outcome from [contracts/workflow-syntax.md](contracts/workflow-syntax.md) and its fixed user message, error-to-outcome helpers for `unreachable`/`timeout`/`denied_by_egress_policy`, and `NewHTTPClient()` built from `egress.NewExternalSecretsPolicy().NewHTTPTransport()` with `REQUEST_TIMEOUT` and at most 3 redirects (depends on T003)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, path rules, grant matching, workflow parsing and audit actions needed by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T005 [P] Create the `ActionSecretBackend` model with find-by-owner/name, list-by-owner, insert, update and delete helpers in `models/actions/secret_backend.go`, implementing `data-model.md` fields `ActionSecretBackend.OwnerID`, `ActionSecretBackend.Name`, `ActionSecretBackend.Type`, `ActionSecretBackend.Endpoint`, `ActionSecretBackend.Settings` (typed Vault/AWS settings struct, JSON in TEXT), `ActionSecretBackend.IsDisabled`, `ActionSecretBackend.PassthroughEnabled`, `ActionSecretBackend.HealthStatus`, `ActionSecretBackend.HealthCheckedUnix`; register it with `db.RegisterModel`
- [ ] T006 [P] Create the `ActionSecretBackendGrant` model with list-by-connection, insert, update, delete and delete-by-connection helpers in `models/actions/secret_backend_grant.go`, implementing `data-model.md` fields `ActionSecretBackendGrant.ConnectionID`, `ActionSecretBackendGrant.AllRepos`, `ActionSecretBackendGrant.RepoIDs`, `ActionSecretBackendGrant.Environments`, `ActionSecretBackendGrant.RequireProtectedRef`, `ActionSecretBackendGrant.AllowPullRequestTarget`, `ActionSecretBackendGrant.PathPrefixes`
- [ ] T007 [P] Create the `ActionSecretResolution` model with bulk insert, find-by-task and delete-by-run helpers in `models/actions/secret_resolution.go`, implementing `data-model.md` fields `ActionSecretResolution.RepoID`, `ActionSecretResolution.RunID`, `ActionSecretResolution.JobID`, `ActionSecretResolution.TaskID`, `ActionSecretResolution.SecretName`, `ActionSecretResolution.ConnectionID`, `ActionSecretResolution.ConnectionName`, `ActionSecretResolution.Path`, `ActionSecretResolution.SecretKey` (column `secret_key`), `ActionSecretResolution.Version`, `ActionSecretResolution.IsPassthrough`, `ActionSecretResolution.Outcome`, `ActionSecretResolution.LeaseIssued`
- [ ] T008 Create migration 370 in `modelmigration/v29/v370.go` that creates all five tables (`action_secret_backend`, `action_secret_backend_grant`, `action_secret_backend_lease`, `action_secret_backend_fingerprint`, `action_secret_resolution`) using frozen struct copies of every field in `data-model.md` (including `ActionSecretBackendLease.*` and `ActionSecretBackendFingerprint.*`, whose live models come in T039 and T023), register `newMigration(370, …)` in `modelmigration/migrations.go`, and add `modelmigration/v29/v370_test.go` (depends on T005–T007)
- [ ] T009 [P] Implement path rules and segment prefix matching from [contracts/workflow-syntax.md](contracts/workflow-syntax.md) "Path rules" (`ValidatePath`, `NormalizePrefix` stripping the trailing `/`, `PrefixCovers`) in `modules/secretbackend/path.go`, with table tests for `..`, `.`, empty segment, `%2F`, `\`, `*`, `?`, whitespace, control chars, 1024-byte limit and `payments` vs `payments-old` in `modules/secretbackend/path_test.go`
- [ ] T010 Implement the Go-side `Permitted(conn, grants, job, ref)` check exactly as the "Matching" pseudo-code in data-model.md (connection enabled and owned by the repo's current owner, fork rule, single-grant match on `ActionSecretBackendGrant.AllRepos`/`RepoIDs`/`Environments`/`RequireProtectedRef`/`AllowPullRequestTarget`/`PathPrefixes`, passthrough ignores prefixes) returning `connection_unavailable`, `fork_refused` or `not_permitted`, in `services/actions/secret_backend_permission.go`, with a grant-matching table test in `services/actions/secret_backend_permission_test.go` (depends on T005, T006, T009)
- [ ] T011 [P] Add `RawEnvironment yaml.Node` (`environment`) and `RawExternalSecrets yaml.Node` (`external-secrets`) to `Job` so both survive single-job payload marshalling in `modules/actions/jobparser/model.go`
- [ ] T012 Create `modules/actions/jobparser/external_secrets.go`: parse `external-secrets` into references (name upper-cased and checked with the `services/secrets` name rules — move or mirror the rule into `modules` if importing `services` breaks layering — case-insensitively unique; allowed keys; literal non-expression `connection`; literal bool `passthrough` exclusive with `path`/`key`/`version`; `path` required otherwise), plus `EvaluateReference` and `EvaluateEnvironment` using `NewInterpeter` with only `github`, `inputs`, `matrix`, `strategy`, `needs`, `vars` and the post-evaluation `key`/`version` rules; add `"external-secrets"` to `stepsJobKeys` in `modules/actions/jobparser/validate.go` so caller jobs get `Unexpected value 'external-secrets'`; tests in `modules/actions/jobparser/external_secrets_test.go` (depends on T011)
- [ ] T013 [P] Define every audit action from [contracts/ui-and-audit.md](contracts/ui-and-audit.md) "Audit events" (`organization:secretbackend:*`, `organization:secretbackend:grant:*`, `repository:secretbackend:*`) with message templates in the existing style in `models/audit/action.go`
- [ ] T014 [P] Add the `org.settings.secret_backends.*` and `actions.external_secrets.*` locale keys used across stories (tab name, form labels, health status names, outcome texts from the contracts table, passthrough warning, `pull_request_target` warning) in `options/locale/locale_en-US.json`

**Checkpoint**: Foundation ready. User story phases can start.

---

## Phase 3: User Story 1 - Connect a backend and use one of its secrets in a workflow (Priority: P1) 🎯 MVP

**Goal**: An org owner creates a Vault (or AWS) connection with one grant in the UI; a job referencing a granted path gets the value as a masked `${{ secrets.NAME }}`, and nothing is persisted.

**Independent Test**: quickstart.md scenarios 1, 2, 3 and 14: configure one connection with one grant, run a workflow that echoes the secret, see `***` in the log, find no copy in DB/logs/API, see dependent jobs not receive an output containing it, and see the disabled-instance message when `ENABLED = false`.

### Implementation for User Story 1

- [ ] T015 [P] [US1] Implement the Vault client in `modules/secretbackend/vault/vault.go`: JWT login (`auth_mount` default `jwt`, `role`, optional `X-Vault-Namespace`), read for KV v1/KV v2 (`?version=N`, destroyed/deleted metadata → `version_unavailable`) and dynamic engines (return `lease_id`, `lease_duration`), `revoke-self`, `GET /v1/sys/health`, and the 403/404/missing-key mapping from [contracts/oidc-claims.md](contracts/oidc-claims.md) "Vault exchange"; never include response bodies in errors
- [ ] T016 [P] [US1] Unit-test the Vault client against `httptest` (login, KV v1, KV v2, pinned and destroyed version, lease returned, revoke-self, 403/404, redirect to a non-allow-listed host refused) in `modules/secretbackend/vault/vault_test.go`
- [ ] T017 [P] [US1] Evaluate the minio `pkg/signer` option first (research.md R6); otherwise add `github.com/aws/aws-sdk-go-v2` (`service/sts`, `service/secretsmanager`) to `go.mod` and run `make tidy`; implement `AssumeRoleWithWebIdentity` (`RoleSessionName=gitea-<runID>-<jobID>`, `DurationSeconds=min(remaining,3600)`) and `GetSecretValue` with optional `VersionId`, key extraction from JSON `SecretString`, the AWS error mapping from [contracts/oidc-claims.md](contracts/oidc-claims.md), and a TCP+TLS health reach of both STS and Secrets Manager hosts in `modules/secretbackend/awssm/awssm.go`, using the egress HTTP client and explicit regional endpoints
- [ ] T018 [P] [US1] Unit-test the AWS client against `httptest` via SDK `BaseEndpoint` (assume role, read whole secret, read key, pinned version, not found, access denied) in `modules/secretbackend/awssm/awssm_test.go`
- [ ] T019 [US1] Factor a reusable `mintJobToken(ctx, task, audience)` out of the existing OIDC token creation (5-minute `exp`, `aud` = connection endpoint, `sub` unchanged) in `services/actions/oidc.go`
- [ ] T020 [US1] Implement connection create and get/list plus grant create in `services/actions/secret_backend.go`: reject user-type owners, lower-case and validate the name, validate type and per-type settings and the endpoint (`https`, or `http` only for loopback IPs; AWS endpoint derived from region) as defined by `data-model.md` `ActionSecretBackend.Name`, `ActionSecretBackend.Endpoint`, `ActionSecretBackend.Settings`; validate grants per `data-model.md` `ActionSecretBackendGrant.RepoIDs` (repos must belong to the org), `ActionSecretBackendGrant.PathPrefixes` (via `secretbackend.NormalizePrefix`), `ActionSecretBackendGrant.RequireProtectedRef` (defaults to true when environments are set); run a health check on create that stores only `ActionSecretBackend.HealthStatus`/`HealthCheckedUnix` and never blocks the save; record `organization:secretbackend:create` and `organization:secretbackend:grant:create` audit events
- [ ] T021 [US1] Implement resolution in `services/actions/secret_backend_resolve.go` following the "Job-start sequence" of [contracts/workflow-syntax.md](contracts/workflow-syntax.md) steps 1, 2, 4–8: parse references from the job payload, fail all with `not_enabled` when the setting is off, evaluate and validate each reference, run `Permitted` (T010) with no backend call, mark the rest `skipped` on any Gitea-side failure, group by connection, mint one token and log in once per connection, read concurrently under a per-connection semaphore (`MAX_CONCURRENT_REQUESTS_PER_CONNECTION`, per process) and `RESOLVE_TIMEOUT`, call `revoke-self` right away when no read returned a lease, store `ActionSecretResolution` rows, record `repository:secretbackend:resolve`/`refuse` audit events once per reference, and return the values map plus the formatted failure block
- [ ] T022 [US1] Hook resolution into `PickTask` in `services/actions/task.go`: after `CreateTaskForRunner` claims the job, call resolution on `context.WithoutCancel` bounded by `RESOLVE_TIMEOUT`; on failure write the failure block to the task log, `StopTask(StatusFailure)` with notifications and return no task; on success merge values into the runner task `Secrets` map so they override stored secrets of the same name
- [ ] T023 [P] [US1] Create the `ActionSecretBackendFingerprint` model (insert-many, find-by-task, delete-for-done-tasks-older-than) in `models/actions/secret_backend_fingerprint.go`, implementing `data-model.md` fields `ActionSecretBackendFingerprint.TaskID`, `ActionSecretBackendFingerprint.Length`, `ActionSecretBackendFingerprint.Digest`
- [ ] T024 [P] [US1] Implement keyed fingerprints and output scanning per research.md R10 (HMAC-SHA256, key = HKDF(SECRET_KEY, "actions-external-secret", taskID); fingerprint each value and each line of ≥ 4 bytes; sliding window per stored length) in `modules/secretbackend/fingerprint.go`, with tests for whole value, embedded value and multi-line value in `modules/secretbackend/fingerprint_test.go`
- [ ] T025 [US1] Store fingerprints in the same pass as resolution in `services/actions/secret_backend_resolve.go`, and drop matching outputs before `InsertTaskOutputIfNotExist` in `UpdateTask`, writing the task log line `Output "<name>" was not saved because it contains an external secret.`, in `routers/api/actions/runner/runner.go` (depends on T021, T023, T024)
- [ ] T026 [US1] Delete `ActionSecretResolution` and `ActionSecretBackendFingerprint` rows with their run in `DeleteRun`/`CleanupOldRuns` in `services/actions/cleanup.go`, and delete connections and grants with the org in the `db.DeleteBeans` list of `services/org/org.go`
- [ ] T027 [US1] Add the org settings routes (list, new, connection page, grant new) in the org `/settings/actions` group of `routers/web/web.go`, returning 404 unless Actions and `[actions.external_secrets] ENABLED` are on, and implement the list, create and grant-create handlers in `routers/web/org/setting/secret_backends.go`
- [ ] T028 [P] [US1] Add the "Secret backends" item to `templates/org/settings/navbar.tmpl` (shown only when the feature is on) and create `templates/org/settings/actions_secret_backends.tmpl` (list: name, type, endpoint, enabled, passthrough, health status and time, grant count)
- [ ] T029 [P] [US1] Create `templates/org/settings/actions_secret_backend_edit.tmpl` (create form; type selector toggles Vault/AWS fields; read-only "Backend setup" box with issuer, audience and example role; grant list) and `templates/org/settings/actions_secret_backend_grant.tmpl` (all repositories or repository picker, environments, protected-ref checkbox pre-checked when environments are set, path prefixes one per line), using `tw-*` and `flex-*` helpers per [contracts/ui-and-audit.md](contracts/ui-and-audit.md)
- [ ] T030 [US1] Write `tests/integration/actions_external_secrets_test.go` with an `httptest` fake Vault allow-listed by `127.0.0.1/32` and the mock runner from `tests/integration/actions_oidc_test.go`: happy path (value in task `Secrets`, resolution row `resolved`, value absent from DB tables and API run/job responses), output containing the value dropped, and `ENABLED = false` failing with `not_enabled` before the task is returned
- [ ] T031 [P] [US1] Write `tests/e2e/org-secret-backends.test.ts`: as org owner, create a Vault connection and a grant in the UI and see them listed, using semantic locators

**Checkpoint**: US1 works end to end with Vault and is demo-ready (MVP).

---

## Phase 4: User Story 2 - A job can only read what its repository was granted (Priority: P1)

**Goal**: Grant scope, environment/protected-ref restrictions and path validation are enforced on the evaluated path before any backend call, and the backend sees a job-specific identity.

**Independent Test**: quickstart.md scenarios 6 and 7: grant repo A `secret/data/a` and repo B `secret/data/b` on one connection; from A, `secret/data/b/x`, `secret/data/a/../b/x` and an input-built `../b/x` are all refused with no request reaching the fake Vault; a repo outside the grant and a user-owned repo get `connection not found or not available to this repository`.

### Implementation for User Story 2

- [ ] T032 [US2] Add the `environment` claim (evaluated job environment name, omitted when none) to `oidcClaims` and to the token minted for resolution in `services/actions/oidc.go`, with a claims test in `services/actions/oidc_test.go`
- [ ] T033 [US2] Evaluate the job's environment (`RawEnvironment`, plain or `environment.name`) with `EvaluateEnvironment`, pass it and `ref_protected` (`git_model.IsRefProtected`) into `Permitted`, and make sure a reference to a connection of another owner, a deleted or disabled connection, or from a user-owned repository yields `connection_unavailable` with the same message as "not found" in `services/actions/secret_backend_resolve.go`
- [ ] T034 [US2] Extend `tests/integration/actions_external_secrets_test.go` with: ungranted path, traversal path, `workflow_dispatch` input building `../b/x` (all refused, fake Vault records no read for them), repository not in any grant, user-owned repository, environment-restricted grant on an unprotected ref refused, and the fake Vault receiving a JWT whose `repository`, `ref`, `event_name`, `workflow` and `environment` claims match the job

**Checkpoint**: US1 and US2 both work; cross-repository reads are impossible on the Gitea side.

---

## Phase 5: User Story 3 - Fork pull requests never obtain backend secrets or credentials (Priority: P1)

**Goal**: Fork PR runs never resolve references, never get a per-job identity minted for a backend, and `pull_request_target` needs an explicit grant opt-in.

**Independent Test**: quickstart.md scenario 8: a fork PR run referencing a granted path (and requesting passthrough) fails with `external secrets are not available to pull requests from forks`; approving the run changes nothing; the fake Vault receives no login.

### Implementation for User Story 3

- [ ] T035 [US3] Add the `fork` claim (`"true"`/`"false"` from `run.IsForkPullRequest`) to `oidcClaims` in `services/actions/oidc.go` and extend the claims test in `services/actions/oidc_test.go`
- [ ] T036 [US3] Apply step 3 of the job-start sequence in `services/actions/secret_backend_resolve.go`: fail every reference with `fork_refused` for fork PR runs whose event is not `pull_request_target`, before parsing grants or minting any token; for fork `pull_request_target` runs, only a grant with `data-model.md` `ActionSecretBackendGrant.AllowPullRequestTarget` may match; do not consult run approval
- [ ] T037 [P] [US3] Add the `pull_request_target` checkbox with its warning to `templates/org/settings/actions_secret_backend_grant.tmpl` and accept it in the grant create handler in `routers/web/org/setting/secret_backends.go`
- [ ] T038 [US3] Extend `tests/integration/actions_external_secrets_test.go` with: fork `pull_request` run refused (also after approval) with no fake-Vault login, fork `pull_request_target` refused without the grant flag and permitted with it

**Checkpoint**: All P1 stories (US1–US3) are complete; the feature is safe to pilot.

---

## Phase 6: User Story 4 - Rotation and revocation take effect for the next job (Priority: P2)

**Goal**: Every job resolves afresh, pinned versions are honored, and dynamic leases are renewed while the job runs and revoked within 60 seconds of any terminal state.

**Independent Test**: quickstart.md scenarios 4, 5 and 9: rotate a secret and re-run (new value); pin a version then destroy it (`version not available`); use a dynamic credential, cancel the job or let it become a zombie, and see the lease revoked within 60s with `lease:issue`/`lease:revoke` audit entries.

### Implementation for User Story 4

- [ ] T039 [P] [US4] Create the `ActionSecretBackendLease` model (insert, find-due-for-revocation, find-due-for-renewal, update TTL/attempts, delete) in `models/actions/secret_backend_lease.go`, implementing `data-model.md` fields `ActionSecretBackendLease.TaskID`, `ActionSecretBackendLease.RepoID`, `ActionSecretBackendLease.RunID`, `ActionSecretBackendLease.JobID`, `ActionSecretBackendLease.ConnectionID`, `ActionSecretBackendLease.Kind`, `ActionSecretBackendLease.BackendSnapshot`, `ActionSecretBackendLease.EncryptedToken` (encrypted with `secret.EncryptSecret(setting.SecretKey, …)`), `ActionSecretBackendLease.LeaseIDs`, `ActionSecretBackendLease.TTLUnix`, `ActionSecretBackendLease.ExpiresUnix`, `ActionSecretBackendLease.RevokeAttempts`
- [ ] T040 [P] [US4] Add `renew-self` and `sys/leases/renew` to the Vault client, treating "token already invalid/expired" on revoke as success, in `modules/secretbackend/vault/vault.go`, with tests in `modules/secretbackend/vault/vault_test.go`
- [ ] T041 [US4] In `services/actions/secret_backend_resolve.go`, when any read returns a `lease_id`, keep the per-job Vault token in an `ActionSecretBackendLease` row (kind `vault_token`, `ExpiresUnix` = task start + job time limit, where the limit is the job's `timeout-minutes` defaulting to 360 and capped by `[actions] ENDLESS_TASK_TIMEOUT`), set `LeaseIssued` on the resolution row, record `repository:secretbackend:lease:issue`, and revoke all issued tokens when a later reference fails
- [ ] T042 [US4] Revoke issued leases on the failure path and on the existing `releaseTaskForRunnerCleanup` path (runner request cancelled after resolution) in `services/actions/task.go`
- [ ] T043 [US4] Implement `services/actions/secret_backend_leases.go`: a notifier implementing `WorkflowJobStatusUpdate` that enqueues revocation when a job reaches a done status (registered via `notify.RegisterNotifier`), and a sweeper that revokes leases whose task is done or whose `ExpiresUnix` passed (`revoke-self` using the snapshot, `RevokeAttempts++` on failure, row deleted and `repository:secretbackend:lease:revoke` recorded on success), renews tokens and leases whose TTL is under 2 minutes while the task runs without exceeding `ExpiresUnix`, and deletes fingerprints 10 minutes after the task is done; the sweeper keeps running while leases remain even when the feature is disabled
- [ ] T044 [US4] Register the `actions_secret_backend_leases` cron task (`@every 30s`, `RUN_AT_START = true`) in `services/cron/tasks_actions.go`
- [ ] T045 [US4] Extend `tests/integration/actions_external_secrets_test.go` with: a fake-Vault dynamic read issuing a lease, revocation after the job finishes and after `StopZombieTasks`, no lease row for static reads (immediate `revoke-self`), a re-run resolving afresh (fake Vault returns a new value), and a pinned destroyed version failing with `version_unavailable`

**Checkpoint**: Rotation and revocation guarantees (SC-003, SC-004) hold.

---

## Phase 7: User Story 5 - Manage connections, policies and visibility (Priority: P2)

**Goal**: Full owner-only management through UI and API, periodic health checks, a job-view table of resolved references, and complete audit coverage.

**Independent Test**: quickstart.md scenarios 11, 12, 13 and 15: create, edit, disable and delete a connection and its grants via UI and API as an owner; the same actions are refused for a non-owner member; a disabled connection fails jobs with `connection not found or not available to this repository`; the job view lists references without values; audit entries exist without values.

### Implementation for User Story 5

- [ ] T046 [US5] Add connection edit (type immutable; endpoint or settings change triggers a health check and records changed field names), enable, disable and delete (cascades grants, leaves lease rows), grant edit and delete, and a "check now" function to `services/actions/secret_backend.go`, recording `organization:secretbackend:{update,enable,disable,delete}` and `organization:secretbackend:grant:{update,delete}` audit events without secret material
- [ ] T047 [US5] Implement the health-check job (iterate enabled connections, store only the status class and time in `data-model.md` `ActionSecretBackend.HealthStatus` / `ActionSecretBackend.HealthCheckedUnix`) in `services/actions/secret_backend.go` and register `actions_secret_backend_health` (`@every 10m`, no-op when the feature is off) in `services/cron/tasks_actions.go`
- [ ] T048 [P] [US5] Create the API types from [contracts/rest-api.md](contracts/rest-api.md) "Types" in `modules/structs/action_secret_backend.go`
- [ ] T049 [US5] Implement the 11 endpoints from [contracts/rest-api.md](contracts/rest-api.md) "Endpoints" (pagination with `X-Total-Count`, 201/200/204, 409 duplicate name, 422 validation errors, swagger comments) in `routers/api/v1/org/action_secret_backend.go`, and mount them in an org-only group with `reqToken()`, `reqOrgOwnership()`, the organization token scope and a 404 guard for `[actions] ENABLED` and `[actions.external_secrets] ENABLED` in `routers/api/v1/api.go` (depends on T046, T048)
- [ ] T050 [US5] Register the response and option types in `routers/api/v1/swagger/action.go` and `routers/api/v1/swagger/options.go`, then run `make generate-swagger` to update `templates/swagger/v1_json.tmpl`
- [ ] T051 [US5] Add edit, enable, disable, delete, health-check, grant edit and grant delete routes in `routers/web/web.go` and handlers in `routers/web/org/setting/secret_backends.go`; wire the buttons with `fetch-action.ts` and add edit/delete controls to `templates/org/settings/actions_secret_backends.tmpl` and `templates/org/settings/actions_secret_backend_edit.tmpl`
- [ ] T052 [US5] Add `externalSecrets` (from the selected attempt's `ActionSecretResolution` rows, with `outcomeText` from the locale) to the job response in `routers/web/repo/actions/view.go`, per [contracts/ui-and-audit.md](contracts/ui-and-audit.md) "Job view"
- [ ] T053 [P] [US5] Render a compact external-secrets table (name, connection, path, key, version, outcome, lease issued) above the step list when `externalSecrets` is non-empty in `web_src/js/components/ActionRunJobView.vue`, then run `make lint-js`
- [ ] T054 [P] [US5] Write `tests/integration/api_org_actions_secret_backends_test.go`: CRUD of connections and grants as owner, 403 for a non-owner member, 404 when the feature is off, 409 duplicate name, 422 invalid prefix and repo outside the org, and audit rows written without values
- [ ] T055 [US5] Extend `tests/integration/actions_external_secrets_test.go` with: a disabled connection failing new jobs with `connection_unavailable`, and the job view JSON listing the references without values

**Checkpoint**: Day-to-day management and security review are possible.

---

## Phase 8: User Story 6 - Passthrough for tools that talk to the backend directly (Priority: P3)

**Goal**: On connections with passthrough enabled, a permitted job gets a masked backend token derived from its own identity, never longer-lived than the job and revoked at job end.

**Independent Test**: quickstart.md scenario 10: passthrough fails with `passthrough not enabled for this connection` by default; after enabling, the job receives a masked token that the fake Vault accepts, and the token is revoked after the job ends.

### Implementation for User Story 6

- [ ] T056 [US6] Resolve passthrough references in `services/actions/secret_backend_resolve.go` per research.md R8: require `data-model.md` `ActionSecretBackend.PassthroughEnabled` (else `passthrough_disabled`) and a grant matching repository, environment and ref; for Vault return the login token, revoke it and fail with `passthrough_ttl_exceeded` when its `lease_duration` exceeds the remaining job time, otherwise store a lease row with `data-model.md` `ActionSecretBackendLease.Kind` = `vault_passthrough_token`; for AWS return the `{"AccessKeyId","SecretAccessKey","SessionToken","Expiration"}` JSON and refuse with `passthrough_ttl_exceeded` when under 15 minutes remain; record `repository:secretbackend:passthrough`
- [ ] T057 [P] [US6] Add the passthrough checkbox with the fixed FR-024 warning to `templates/org/settings/actions_secret_backend_edit.tmpl` and accept it in the create/edit handlers in `routers/web/org/setting/secret_backends.go`
- [ ] T058 [US6] Extend `tests/integration/actions_external_secrets_test.go` with: passthrough refused when disabled, issued and recorded as a lease when enabled, refused for a token TTL above the job limit, and revoked when the job ends; and extend `modules/secretbackend/awssm/awssm_test.go` with the 15-minute passthrough refusal

**Checkpoint**: All six user stories work independently.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Verification and documentation across stories.

- [ ] T059 [P] Confirm the Gitea runner's default `fetch_timeout` against the runner source (research.md R3) and adjust the `RESOLVE_TIMEOUT` comment in `custom/conf/app.example.ini` if needed; list the operator notes (runner `fetch_timeout`, STS host allow-listing, Vault performance-standby redirects) for the docs companion PR in `specs/001-external-secret-backends/quickstart.md`
- [ ] T060 [P] Audit for value leakage: grep all new code in `services/actions/secret_backend_*.go`, `modules/secretbackend/` and `routers/api/v1/org/action_secret_backend.go` for logging of values, tokens or response bodies, and fix any found
- [ ] T061 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make generate-swagger && make swagger-check` and `make test-migration`, and fix any findings
- [ ] T062 Run the "Automated checks" and the manual scenarios of `specs/001-external-secret-backends/quickstart.md` and record any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T001 → T003 → T004; T002 is independent.
- **Foundational (Phase 2)**: depends on Setup. Blocks every story.
- **US1 (Phase 3)**: depends on Foundational. MVP.
- **US2 (Phase 4)** and **US3 (Phase 5)**: depend on US1's resolver (T021, T022) because they add checks to it; independent of each other except for shared edits to `services/actions/oidc.go` and `services/actions/secret_backend_resolve.go` (do them one after the other).
- **US4 (Phase 6)**: depends on US1 (T015, T021, T022).
- **US5 (Phase 7)**: depends on US1 (T020, T027–T029). API work (T048–T050) can start right after Foundational plus T020.
- **US6 (Phase 8)**: depends on US1 and on US4's lease model and sweeper (T039, T043).
- **Polish (Phase 9)**: after the desired stories.

### Within Each User Story

- Models before services, services before routes and templates, integration tests last (they extend one shared file, so they run one after the other across stories).

### Parallel Opportunities

- Setup: T002 alongside T001/T003/T004.
- Foundational: T005, T006, T007, T009, T011, T013, T014 in parallel; then T008, T010, T012.
- US1: T015–T018 (clients and their tests), T023, T024, T028, T029, T031 in parallel.
- US4: T039 and T040 in parallel.
- US5: T048, T053, T054 in parallel.
- After US1, US4 and US5 can be worked on in parallel with US2/US3 by different people.

---

## Parallel Example: User Story 1

```bash
# Backend clients and their tests:
Task: "Implement the Vault client in modules/secretbackend/vault/vault.go"
Task: "Unit-test the Vault client in modules/secretbackend/vault/vault_test.go"
Task: "Implement the AWS client in modules/secretbackend/awssm/awssm.go"
Task: "Unit-test the AWS client in modules/secretbackend/awssm/awssm_test.go"

# Output protection and UI, in parallel with the clients:
Task: "Create ActionSecretBackendFingerprint in models/actions/secret_backend_fingerprint.go"
Task: "Implement fingerprints in modules/secretbackend/fingerprint.go"
Task: "Create templates/org/settings/actions_secret_backends.tmpl and the navbar item"
Task: "Create templates/org/settings/actions_secret_backend_edit.tmpl and actions_secret_backend_grant.tmpl"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1). AWS (T017, T018) may land right after Vault without blocking the MVP.
3. **Stop and validate** with quickstart.md scenarios 1, 2, 3 and 14.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → MVP demo.
3. US2 + US3 → the P1 security guarantees; required before any pilot.
4. US4 → rotation and revocation.
5. US5 → full management, API and visibility.
6. US6 → passthrough.

---

## Notes

- One migration (T008) creates all five tables even though the lease and fingerprint models are added in later phases, so the feature ships with a single migration number.
- `T048`–`T050` change the API: run `make generate-swagger` and commit the regenerated `templates/swagger/v1_json.tmpl`.
- Commit after each task or logical group; Conventional Commits with an `Assisted-by` trailer per `AGENTS.md`.
