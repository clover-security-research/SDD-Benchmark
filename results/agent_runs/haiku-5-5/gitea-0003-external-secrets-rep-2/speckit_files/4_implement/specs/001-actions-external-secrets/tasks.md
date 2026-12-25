# Tasks: Actions External Secret Backends

**Input**: Design documents from `/specs/001-actions-external-secrets/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md names the test files and quickstart.md defines the automated checks that prove the feature. Write each test next to its story; it must fail before the implementation it covers is merged.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Field citations use the form `(data-model.md: Entity.field)`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Instance configuration and the one new module dependency

- [X] T001 Add `EXTERNAL_SECRETS` (bool, default `false`) and `EXTERNAL_SECRETS_CACHE_TTL` (default 60, startup error outside 0 to 300) to `modules/setting/actions.go` (contracts/workflow-and-config.md "Instance settings"; research.md R11)
- [X] T002 Add `github.com/aws/aws-sdk-go-v2` with `service/sts` and `service/secretsmanager` to `go.mod` after verifying the upstream release; run `make tidy` (research.md R4)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, provider contract, egress, audit actions, cache and policy helpers. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create `modelmigration/v29/external_secret_backends.go` that creates the tables `secret_backend`, `secret_backend_grant`, `secret_backend_lease`, `secret_backend_resolution` and `secret_backend_reference` with their indexes (data-model.md "Migration"), using `SyncWithOptions` (docs/guidelines-backend.md); register it as migration 370 in `modelmigration/migrations.go`
- [X] T004 Create `models/secret/backend.go` with the `SecretBackend` struct and every field in `data-model.md: SecretBackend.*`, enum constants for `Type`, `AuthMethod` and `UsagePolicy`, the unique index on (`OwnerID`, `Name`), and `Validate()` that enforces `SecretBackend.Name`, `SecretBackend.Type`, `SecretBackend.AuthMethod` (must match `Type`), `SecretBackend.Region` (required for AWS) and `SecretBackend.PathRules` (at least one entry)
- [X] T005 [P] Create `models/secret/backend_grant.go` with the `SecretBackendGrant` struct (`data-model.md: SecretBackendGrant.BackendID, RepoID, EnvironmentName`), the unique index, and `Validate()` that makes `SecretBackendGrant.EnvironmentName` empty for `selected_repos` and required for `environment_restricted`
- [X] T006 [P] Create `models/secret/backend_lease.go` with the `SecretBackendLease` struct (`data-model.md: SecretBackendLease.Kind, ExternalLeaseID, ExpiresAt, RenewAfter, State, Updated`), its enum constants, and a conditional-update claim helper for `active` to `renewing` (`data-model.md: SecretBackendLease.State`)
- [X] T007 [P] Create `models/secret/backend_resolution.go` with the `SecretBackendResolution` struct and enum constants for `Outcome` and `Source` (`data-model.md: SecretBackendResolution.RunJobID, RunID, BackendID, ConnectionName, Path, Key, Outcome, Source, Reason, Created`); the struct must have no value column
- [X] T008 [P] Create `models/secret/backend_reference.go` with the `SecretBackendReference` struct and its unique index on (`RunJobID`, `OpaqueName`) (`data-model.md: SecretBackendReference.RunJobID, OpaqueName, ConnectionName, PathExpression, Key`)
- [X] T009 [P] Create `models/secret/backend_test.go` with unit tests `TestSecretBackendValidate` and `TestSecretBackendGrantValidate` covering `SecretBackend.Name`, `SecretBackend.AuthMethod` vs `SecretBackend.Type`, `SecretBackend.Region`, `SecretBackend.PathRules` and `SecretBackendGrant.EnvironmentName` per usage policy
- [X] T010 [P] Add `NewExternalSecretBackendPolicy` to `modules/egress/policies.go`, reusing `NewSecurityPolicy` with the usage name "external secret backend" (research.md R5)
- [X] T011 [P] Create `modules/secretbackend/provider.go` with the `Provider` interface (`Authenticate`, `ReadKV`, `Lease`, `Renew`, `Revoke`, `Health`) and sentinel errors for not found, key missing, empty value, refused and unreachable (plan.md Design Notes 1 and 5)
- [X] T012 [P] Create `modules/secretbackend/client.go` with a shared `http.Client` whose dialer is the external-secret egress policy from T010, a 10 s timeout, a 1 MiB response body limit, and no redirects (research.md R5; FR-035)
- [X] T013 [P] Define the ten audit actions in `models/audit/action.go`: six management actions and four resolution actions, with the IDs and message templates in contracts/audit-events.md
- [X] T014 Create `services/secrets/backend_cache.go` with cache entries keyed by connection ID, generation, repository, environment, canonical path and key; values encrypted with `setting.SecretKey`; TTL is min(configured TTL, 300 s); TTL 0 bypasses the cache entirely; concurrent reads for one key share one call through `singleflight` (research.md R6; FR-020 to FR-022)
- [X] T015 Create `services/secrets/backend_policy.go` with canonical path handling (`path.Clean`, trim slashes, reject empty, `..` and control characters; research.md R9), path-rule matching where `*` matches one segment and `**` crosses segments (`data-model.md: SecretBackend.PathRules`), and the usage-policy check of repository and environment against the grants (`data-model.md: SecretBackend.UsagePolicy, SecretBackendGrant.RepoID, SecretBackendGrant.EnvironmentName`). The connection row is read on every call, before any cache lookup (FR-010, FR-011)

**Checkpoint**: Persistence, provider contract, cache and policy helpers exist; user stories can begin

---

## Phase 3: User Story 1 - Use an external secret in a workflow job (Priority: P1) 🎯 MVP

**Goal**: A job that references `secrets.ext(<connection>, <path>, <key>)` receives the resolved value, masked, with nothing written to Gitea's secret store.

**Independent Test**: With one connection configured and a repository permitted to use it, run a job that references one secret. The job receives the value, the value is masked in logs, and no Actions secret with that value exists afterward. The test seeds the connection through `models/secret`, because the REST API is delivered in US2.

### Spike for User Story 1

- [X] T016 [US1] Spike: confirm that the `gitea.dev/actionslib` parser accepts `secrets.GITEA_EXT_<hex>` in `run`, `env`, `with` and `if`, and which path expressions need `needs` context (research.md R2 a and b). Record the result in `specs/001-actions-external-secrets/research.md`. This blocks T022

### Tests for User Story 1

- [X] T017 [P] [US1] Unit tests in `modules/secretbackend/vault/vault_test.go` using `httptest`: AppRole login, KV v2 read, refused (403), not found (404), and empty value mapped to the sentinel errors in T011
- [X] T018 [P] [US1] Unit tests in `services/actions/external_secret_rewrite_test.go`: `secrets.ext(...)` in `run`, `env`, `with` and `if` is rewritten; the same (connection, path, key) maps to one opaque name
- [X] T019 [US1] Integration test `TestExternalSecretJobResolve` in `tests/integration/actions_external_secrets_test.go`: a job receives the value in its environment; the log shows `***`; no Actions secret with that name or value is created (quickstart S5); repeated references resolve with one backend read (quickstart S6); a reusable workflow whose path comes from `inputs` resolves per run with no run seeing another run's value (spec US1 acceptance 3). Uses a fake Vault from `httptest`, and completes in under 2 s

### Implementation for User Story 1

- [X] T020 [P] [US1] Implement `modules/secretbackend/vault/vault.go`: AppRole login (`POST /v1/auth/approle/login`) and KV v2 read (`GET /v1/<mount>/data/<path>`), mapped to the sentinel errors in T011 (research.md R3)
- [X] T021 [P] [US1] Implement `modules/secretbackend/awssm/awssm.go`: `AssumeRole` with session name `gitea-<repoID>-<runJobID>`, then `GetSecretValue` in the connection's region. The contract requires a key, so parse the secret JSON and read that key (research.md R4)
- [X] T022 [US1] Implement `services/actions/external_secret_rewrite.go`: rewrite each `secrets.ext(<connection>, <path>, <key>)` to `secrets.GITEA_EXT_<hex>` before the workflow is parsed and stored, and store one `SecretBackendReference` per distinct reference per run job (`data-model.md: SecretBackendReference.OpaqueName, ConnectionName, PathExpression, Key`; plan.md Design Notes 2). Depends on T016
- [X] T023 [US1] Create `services/secrets/backend_provider.go` that builds a `Provider` from a `SecretBackend` row by decrypting `data-model.md: SecretBackend.CredentialsEncrypted` with `setting.SecretKey`, using AppRole for Vault and the IAM role for AWS
- [X] T024 [US1] Implement `services/secrets/backend_resolve.go` `Resolve` for one run job: evaluate each path expression with `NewInterpeter`, canonicalize it, check policy and path rules (T015) before the cache (T014), read from the provider on a miss through singleflight, and return values keyed by opaque name. Each distinct (connection, path, key) is resolved once per job. A failure names the connection, path and key and never falls back to a stored secret (FR-019). Write one `SecretBackendResolution` row per reference with `data-model.md: SecretBackendResolution.Path, Key, Outcome, Source, Reason`. An empty path fails before any backend call
- [X] T025 [US1] Edit `buildRunnerTask` in `services/actions/task.go`: call `Resolve` after the job is claimed and before the task is returned, merge the values into `Task.Secrets` under the opaque names, and on failure call `releaseTaskForRunnerCleanup` and fail the job with the reference message from contracts/workflow-and-config.md (research.md R1; FR-014)
- [X] T026 [US1] Confirm in `services/secrets/backend_resolve.go` and `services/actions/task.go` that no path calls a writer in `models/secret` for Actions secrets (FR-016), and record the check in the test from T019

**Checkpoint**: A job with a permitted connection receives a masked value; User Story 1 works independently

---

## Phase 4: User Story 2 - Connect a secret backend and control who may use it (Priority: P1)

**Goal**: An organization owner creates, edits and deletes connections under the organization's Actions settings, sets the usage policy, and sees health status.

**Independent Test**: As an organization owner, create a connection with a valid endpoint and auth method, set a usage policy to a selected list of repositories, and confirm the health status reflects reachability.

### Tests for User Story 2

- [X] T027 [US2] Integration test `TestExternalSecretBackendManagement` in `tests/integration/actions_external_secrets_test.go`: no route when the feature is off (quickstart S1); an owner creates a Vault connection and reads it back with health fields and no `credentials` (S2); `http://`, malformed and egress-blocked endpoints return 400 with a reason and save nothing (S3); a non-owner's create, update, delete and policy requests return 403 with no change (S4). Completes in under 2 s
- [X] T028 [P] [US2] Unit tests in `services/secrets/backend_test.go` for endpoint validation (HTTPS only, well-formed, egress-blocked host) and the reason message for each case

### Implementation for User Story 2

- [X] T029 [US2] Create `services/secrets/backend.go` create, update and delete inside `db.WithTx`: run `Validate()` from T004; endpoint must be HTTPS, well-formed and egress-permitted (`data-model.md: SecretBackend.Endpoint`); every path rule must be canonical (`data-model.md: SecretBackend.PathRules`); credentials are encrypted into `SecretBackend.CredentialsEncrypted`; a name already in use returns a conflict
- [X] T030 [US2] Extend `services/secrets/backend.go` with usage-policy writes in the same transaction: replace the grant rows (`data-model.md: SecretBackendGrant.RepoID, EnvironmentName`) and set `data-model.md: SecretBackend.UsagePolicy`. Bump `data-model.md: SecretBackend.Generation` on a policy change (research.md R6; FR-028)
- [X] T031 [US2] Extend `services/secrets/backend.go` delete: remove the grant rows, set `data-model.md: SecretBackendResolution.BackendID` to 0 on the job's resolution rows so the audit trail is kept, and bump `data-model.md: SecretBackend.Generation` (data-model.md "Cascade on connection delete")
- [X] T032 [US2] Create `services/secrets/backend_health.go`: run `Provider.Health` (AppRole login for Vault, `AssumeRole` for AWS) and update `data-model.md: SecretBackend.HealthReachable, HealthCheckedAt, HealthLastReachableAt, HealthError`. `HealthError` is sanitized and at most 256 characters. A failed check never disables the connection (spec edge case; FR-006)
- [X] T033 [US2] Register the 5-minute health-check task in `services/cron/tasks_actions.go` with `RegisterTaskFatal` (research.md R8; FR-006)
- [X] T034 [US2] Implement the handlers in `routers/api/v1/org/action.go` for list, create, get, patch, delete and `POST /{name}/health` (contracts/rest-api.md), owner-only, with Swagger comments; no response includes `credentials`
- [X] T035 [US2] Register the `/orgs/{org}/actions/secret-backends` routes in `routers/api/v1/api.go` only when `setting.Actions.EXTERNAL_SECRETS` is true (FR-036; contracts/rest-api.md)
- [X] T036 [US2] Add the owner-only organization Actions settings page: handler in `routers/web/org/` and template in `templates/org/settings/`, showing connections, a form for type, endpoint, auth method, path rules and usage policy, and the health status with "last reachable". Follow docs/guidelines-frontend.md, and add English strings to `options/locale/locale_en-US.json` only

**Checkpoint**: Owners manage connections and see health; User Stories 1 and 2 work independently

---

## Phase 5: User Story 3 - Reads are limited to what each repository is granted (Priority: P1)

**Goal**: A job reads only the secrets its repository, environment and path rules grant. Fork pull requests never receive external secrets or backend calls.

**Independent Test**: Configure a connection permitted for repository A only. From repository B, and from a fork pull request of repository A, run jobs that reference the same path. Every attempt is refused before any value is read.

### Tests for User Story 3

- [X] T037 [P] [US3] Unit tests in `services/secrets/backend_policy_test.go`: canonical path (trailing slash, `..`, control characters), `*` against `**` matching, and repository and environment-restricted checks
- [X] T038 [US3] Integration test `TestExternalSecretAccessScope` in `tests/integration/actions_external_secrets_test.go`: a repository outside the policy is refused with zero backend requests (quickstart S7); a path outside the rules is refused (S8); two permitted repositories each get their own value with one read per repository (S9); a fork pull request is refused with no backend call (S10); a job outside the named environment is refused (spec US3 acceptance 6). Completes in under 2 s

### Implementation for User Story 3

- [X] T039 [US3] Verify that `ActionRunJob` carries the environment name needed for `SecretBackendGrant.EnvironmentName` checks, and record the result in `specs/001-actions-external-secrets/research.md` (research.md open verification items)
- [X] T040 [US3] Edit `services/secrets/backend_resolve.go` so the checks run in this order: feature enabled, connection row, usage policy including environment, path rules, then cache and backend. Refusals use the messages in contracts/workflow-and-config.md and make no backend call (FR-010, FR-011)
- [X] T041 [US3] Edit `buildRunnerTask` in `services/actions/task.go`: before any resolution, fail a job that references `secrets.ext` when it is triggered by a fork pull request, using the same condition as `GetSecretsOfTask` (`IsForkPullRequest` and not `pull_request_target`), with the message "external secrets are unavailable for this trigger" (research.md R13; FR-034)

**Checkpoint**: Scope, path and fork refusals hold; User Stories 1 to 3 work independently

---

## Phase 6: User Story 4 - Rotated and revoked secrets take effect in CI (Priority: P2)

**Goal**: Rotated values reach jobs after the cache TTL. A revoked value stops being served once Gitea observes the revocation, and deleting a connection or removing a repository takes effect at once.

**Independent Test**: Resolve a secret, change its value in the backend, and start a new job after the TTL. Then revoke it and start another job; the revoked value is not used.

### Tests for User Story 4

- [X] T042 [P] [US4] Unit tests in `services/secrets/backend_cache_test.go` with an injected clock: a hit within TTL skips the provider; an expired entry triggers a read; TTL 0 always reads; a generation bump makes existing entries unreachable (quickstart S11 and S13 at the cache level)
- [X] T043 [US4] Integration test `TestExternalSecretRotationRevocation` in `tests/integration/actions_external_secrets_test.go`: after the TTL the new value is served (quickstart S11); a revoked value fails the job, the next job also fails, and the cached value is not served (S12); deleting the connection or removing the repository refuses the next job at once (S13). Uses the injected clock, with no sleeps

### Implementation for User Story 4

- [X] T044 [US4] Inject a clock into `services/secrets/backend_cache.go` and `services/secrets/backend_resolve.go` so TTL tests are deterministic (plan.md Constraints; AGENTS.md "Wait on a deterministic condition")
- [X] T045 [US4] Edit `services/secrets/backend_resolve.go`: when the provider returns the refused sentinel, bump `data-model.md: SecretBackend.Generation` so every cache entry for the connection is unreachable, record the resolution with `data-model.md: SecretBackendResolution.Outcome` `failed`, and fail the job with "connection ... refused access to ..." (FR-027)
- [X] T046 [US4] Edit `services/secrets/backend.go` so that path-rule changes and passthrough changes also bump `data-model.md: SecretBackend.Generation` in the same transaction (data-model.md "State transitions"; FR-028)

**Checkpoint**: Rotation and revocation behave per FR-026 to FR-028; User Stories 1 to 4 work independently

---

## Phase 7: User Story 5 - Leased credentials for the length of a job (Priority: P2)

**Goal**: A Vault dynamic credential stays valid for the whole job. Gitea renews its lease and releases it when the job ends.

**Independent Test**: Run a job that resolves a leased credential running longer than the lease's initial duration. The credential stays valid for the job's full duration, and the lease is released when the job ends.

### Tests for User Story 5

- [X] T047 [P] [US5] Unit tests in `modules/secretbackend/vault/lease_test.go`: renew and revoke requests, and mapping of a refused renewal to the sentinel error
- [X] T048 [US5] Integration test `TestExternalSecretLeases` in `tests/integration/actions_external_secrets_test.go`: a fake Vault issues a 20 s lease and the job runs for 60 s on the injected clock; the lease is renewed before expiry and released on completion (quickstart S14); a refused renewal fails the job with "external credential is no longer valid". Completes in under 2 s

### Implementation for User Story 5

- [X] T049 [US5] Verify in `services/cron/tasks_actions.go` context whether cron tasks run on every instance or on one instance in a cluster, and record the result in research.md R7. Adjust the renewal claim in T053 if needed
- [X] T050 [P] [US5] Implement `modules/secretbackend/vault/lease.go`: dynamic read returning the lease ID and TTL, renewal with `POST /v1/sys/leases/renew`, and revocation with `PUT /v1/sys/leases/revoke` (research.md R3)
- [X] T051 [US5] Implement `services/secrets/backend_lease.go`: create a `SecretBackendLease` row when a dynamic read returns a lease (`data-model.md: SecretBackendLease.Kind, ExternalLeaseID, ExpiresAt, RenewAfter`); `RenewAfter` is a third of the remaining TTL. `ExternalLeaseID` never holds the credential. Claim rows by conditional update from `active` to `renewing`, and provide the release helper that sets `data-model.md: SecretBackendLease.State` to `released`
- [X] T052 [US5] Edit `services/secrets/backend_resolve.go` so a dynamic read creates its lease through `services/secrets/backend_lease.go` and the job receives the credential (spec US5 acceptance 1)
- [X] T053 [US5] Register in `services/cron/tasks_actions.go` a lease renewal task every 30 s that claims rows whose `data-model.md: SecretBackendLease.RenewAfter` has passed, and a cleanup that deletes `released` rows older than one day (`data-model.md: SecretBackendLease.State`). A renewal that fails cancels the job through `services/actions/cancel.go` with "external credential is no longer valid" (FR-025)
- [X] T054 [US5] Edit `services/actions/cancel.go` and the completion path in `services/actions/task.go` so every lease the job holds is released (FR-024)
- [X] T055 [US5] Edit the abandoned-task cleanup in `services/actions/clear_tasks.go` (plan.md names this file; research.md R7 names `cleanup.go`, so use whichever file exists) to release leases held by abandoned or zombie tasks
- [X] T056 [US5] Edit the connection delete path in `services/secrets/backend.go` to release `active` and `renewing` leases best-effort, after attempting backend revocation (data-model.md "Cascade on connection delete")

**Checkpoint**: Leases are renewed and released; User Stories 1 to 5 work independently

---

## Phase 8: User Story 6 - Tools authenticate to the backend themselves (Priority: P2)

**Goal**: A job that requests passthrough receives a short-lived Vault token scoped to the connection, instead of the resolved value. The token ends with the job.

**Independent Test**: Enable passthrough on a connection, request it from a permitted job, and verify the job receives a token that expires when the job ends. A job the policy does not permit receives nothing.

### Tests for User Story 6

- [X] T057 [P] [US6] Unit tests in `modules/secretbackend/vault/token_test.go`: child token creation with an explicit TTL, and revoke-self at job end
- [X] T058 [US6] Integration test `TestExternalSecretPassthrough` in `tests/integration/actions_external_secrets_test.go`: passthrough disabled fails the job with no token issued (quickstart S15.1); an enabled Vault connection gives a permitted job a child token that is revoked at completion (S15.2); a non-permitted job is refused (S15.3); AWS passthrough is refused at save with a 400 (S15.4). Completes in under 2 s

### Implementation for User Story 6

- [X] T059 [P] [US6] Implement `modules/secretbackend/vault/token.go`: `POST /v1/auth/token/create` with a TTL bounded by the job timeout (FR-031), and `POST /v1/auth/token/revoke-self` at job end (research.md R3)
- [X] T060 [US6] Edit `services/secrets/backend.go` so `data-model.md: SecretBackend.PassthroughEnabled` defaults to false and is set only by the owner. Refuse `true` for `aws_secrets_manager` at save with "passthrough is not available for AWS connections in this release" (research.md R14; FR-030)
- [X] T061 [US6] Edit `services/actions/external_secret_rewrite.go` to accept an optional fourth argument literal `passthrough` in `secrets.ext(...)`, and document it in `specs/001-actions-external-secrets/contracts/workflow-and-config.md`. The contract was silent on how a job requests passthrough, so this is the decision recorded in Decisions below
- [X] T062 [US6] Implement passthrough in `services/secrets/backend_resolve.go`: refuse fork pull requests (FR-033), refuse when passthrough is not enabled (FR-032), refuse when the job is not permitted (FR-032); otherwise issue the child token through `modules/secretbackend/vault/token.go`, record a `SecretBackendLease` with `Kind` `passthrough`, and record the resolution with outcome and source `passthrough`

**Checkpoint**: Passthrough is opt-in, owner-only and job-bounded; User Stories 1 to 6 work independently

---

## Phase 9: User Story 7 - See and audit what each job resolved (Priority: P2)

**Goal**: Reviewers see each job's references and their outcomes in the job summary, and every resolution and connection change is in the audit log. No value appears in either.

**Independent Test**: Run a job with two references, then change a usage policy. The job summary lists both references with their source, and the audit log holds the resolution and policy-change events.

### Tests for User Story 7

- [X] T063 [US7] Integration test `TestExternalSecretAudit` in `tests/integration/actions_external_secrets_test.go`: a job with served, cached and refused references yields four audit rows with no value (quickstart S16; contracts/audit-events.md Verification); each management action writes one audit row naming the actor, with no credential material (SC-009); no value appears in logs, the job summary or audit rows (SC-008). Completes in under 2 s

### Implementation for User Story 7

- [X] T064 [US7] Edit `services/secrets/backend.go` to record the six management audit events (`create`, `update`, `delete`, `policy`, `paths`, `passthrough`) in the same transaction as each change, with metadata that holds field names only (contracts/audit-events.md; FR-039)
- [X] T065 [US7] Edit `services/secrets/backend_resolve.go` to record the resolution audit events `served`, `cached`, `refused` and `failed` for each reference. A refusal is recorded before any backend call (contracts/audit-events.md; FR-011, FR-037)
- [X] T066 [US7] Verify where the job summary is rendered in the run view, and record the location in `specs/001-actions-external-secrets/research.md` (research.md open verification items)
- [X] T067 [US7] Render the external reference list in the job summary from the job's `data-model.md: SecretBackendResolution` rows, showing connection, path, key, outcome and source, and never a value (FR-038; contracts/workflow-and-config.md "Job summary")

**Checkpoint**: All seven stories work independently

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Generated files, documentation, linting and the quickstart pass

- [ ] T068 [P] Write concise user-facing documentation for connections, usage policy, path rules and `secrets.ext(...)` next to the existing Actions secrets docs under `docs/content/` (AGENTS.md "Write docs concisely"; no implementation details)
- [X] T069 [P] Document `[actions] EXTERNAL_SECRETS` and `EXTERNAL_SECRETS_CACHE_TTL` where the existing `[actions]` options are documented (docs/development.md guidance)
- [X] T070 Run `make generate-swagger` after the handlers in T034 and commit the regenerated spec (contracts/rest-api.md)
- [X] T071 Run `make fmt`, confirm `make tidy` leaves no diff after T002, and run `make lint-go`. Run `make lint-js`, `make lint-css` and `make lint-templates` for the files changed in T036
- [X] T072 Confirm every new `.go` file introduced by this feature has a copyright header with the year 2026 (AGENTS.md)
- [X] T073 Run `make test-backend#TestExternalSecret` and `make test-integration#TestExternalSecret`, and `make test-frontend` if a Vitest module was added; record the results
- [ ] T074 Walk quickstart.md scenarios S1 to S16 against the automated suite, record which ones are covered by which test, and resolve the remaining items in its "Done when" section

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phase 3 to 9)**: Depend on Foundational. US1 comes first, then US2 (connections), then US3 (scope). US4, US5 and US6 build on US1; US6 also depends on the release path from US5 (T054). US7 depends on US1 and US2
- **Polish (Phase 10)**: Depends on the stories it documents

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Its integration test seeds connections through `models/secret`, so it does not wait for US2
- **US2 (P1)**: Starts after Foundational. Independent of US1 code, but shares `services/secrets/backend.go` with US4, US5, US6 and US7
- **US3 (P1)**: Needs the resolution path from US1 (T024) and grants from US2 (T030)
- **US4 (P2)**: Needs US1 resolution and US2 generation writes
- **US5 (P2)**: Needs US1 resolution (T024); the release path in T054 is also used by US6
- **US6 (P2)**: Needs US1 resolution, US3 fork gate (T041) and US5 release path (T054)
- **US7 (P2)**: Needs US1 resolution (T024, T065) and US2 management writes (T029 to T031)

### Within Each User Story

- Tests are written before the implementation they cover and must fail first
- Models before services; services before handlers; handlers before UI
- The spike in T016 completes before T022

### Parallel Opportunities

- Setup: T001 and T002 touch different files
- Foundational: T005 to T013 touch different files and can run together after T003 and T004
- US1: T017, T018, T020 and T021 touch different files
- US2: T028 touches a different file from T027 and can run in parallel with it
- US3: T037 runs alongside T038's preparation
- US5: T047 and T050 touch different files
- US6: T057 and T059 touch different files
- Polish: T068 and T069 touch different files

---

## Parallel Example: User Story 1

```bash
# Tests for US1 that touch different files:
Task: "Unit tests in modules/secretbackend/vault/vault_test.go (T017)"
Task: "Unit tests in services/actions/external_secret_rewrite_test.go (T018)"

# Provider implementations, different files:
Task: "Implement modules/secretbackend/vault/vault.go (T020)"
Task: "Implement modules/secretbackend/awssm/awssm.go (T021)"
```

---

## Implementation Strategy

### MVP First

All three P1 stories (US1, US2, US3) are needed for a usable MVP. US1 alone has no way to create a connection outside tests, and running it without US3 would let any repository read any connection.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1, after the spike in T016
4. Complete Phase 4: US2 for connections and health
5. Complete Phase 5: US3 for scope and fork gating
6. **STOP and VALIDATE**: quickstart S1 to S10

### Incremental Delivery

1. Foundational, then US1: a job receives a masked value (seeded connection)
2. US2: owners manage connections
3. US3: access is enforced; safe to enable for a design partner
4. US4 and US5: rotation, revocation and leases
5. US6: passthrough, Vault only
6. US7: audit and job summary
7. Polish: docs, generated files, quickstart pass

---

## Notes

- `[P]` tasks touch different files with no dependency on an incomplete task
- `[Story]` maps each task to its user story for traceability
- Integration tests in `tests/integration/actions_external_secrets_test.go` share one file, so they are not marked `[P]`
- Every test that waits on backend state uses the injected clock or a fake backend's call count; no `sleep` (AGENTS.md)
- Commit after each task or logical group
- Avoid: fallback to stored Actions secrets, values in logs, audit rows, summaries or the secret store

---

## Decisions Made Without Review

These were decided without a human answer, as this step required. Each one can be changed by the reviewer.

1. **Tests included.** plan.md names the test files and quickstart.md defines the automated checks that prove the feature. The spec does not ask for test-first work, so the test tasks are not gated as strict TDD, but each one must cover behaviour before it is merged.
2. **Reference storage added to the data model.** data-model.md had no table for a job's unresolved `secrets.ext(...)` calls, which the rewrite in T022 needs. I added `SecretBackendReference` (T008) and changed the table count from four to five in data-model.md and T003. This does not change the audit table.
3. **Passthrough request syntax.** No contract defined how a job asks for passthrough. Decision: an optional fourth literal argument, `secrets.ext(<connection>, <path>, <key>, 'passthrough')` (T061). It must be recorded in contracts/workflow-and-config.md.
4. **Key requirement.** The contract requires `<key>` on every call, so the AWS branch in research.md R4 that uses the whole `SecretString` is not implemented (T021).
5. **Path matching stays case-sensitive**, as research.md R9 decided. The spec's case-insensitive edge case is not implemented and is listed as a deviation for the spec owner.
6. **Story order.** The three P1 stories come first in priority order (US1, US2, US3), then the P2 stories (US4 to US7). US1 integration tests seed connections directly, so US1 does not depend on the REST API.
